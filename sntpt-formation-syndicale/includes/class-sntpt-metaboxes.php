<?php
if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

/**
 * Meta boxes d'administration pour les Formations, Leçons et Quiz.
 */
class SNTPT_Metaboxes {

	public static function init() {
		add_action( 'add_meta_boxes', array( __CLASS__, 'register_metaboxes' ) );
		add_action( 'save_post_sntpt_formation', array( __CLASS__, 'save_formation' ) );
		add_action( 'save_post_sntpt_lecon', array( __CLASS__, 'save_lecon' ) );
		add_action( 'save_post_sntpt_quiz', array( __CLASS__, 'save_quiz' ) );
	}

	public static function register_metaboxes() {
		add_meta_box( 'sntpt_formation_details', __( 'Détails de la formation', 'sntpt-formation' ), array( __CLASS__, 'render_formation_details' ), 'sntpt_formation', 'side', 'default' );
		add_meta_box( 'sntpt_formation_curriculum', __( 'Programme de la formation (leçons)', 'sntpt-formation' ), array( __CLASS__, 'render_formation_curriculum' ), 'sntpt_formation', 'normal', 'default' );

		add_meta_box( 'sntpt_lecon_details', __( 'Détails de la leçon', 'sntpt-formation' ), array( __CLASS__, 'render_lecon_details' ), 'sntpt_lecon', 'normal', 'high' );

		add_meta_box( 'sntpt_quiz_lecon', __( 'Leçon associée', 'sntpt-formation' ), array( __CLASS__, 'render_quiz_lecon' ), 'sntpt_quiz', 'side', 'default' );
		add_meta_box( 'sntpt_quiz_questions', __( 'Questions du quiz', 'sntpt-formation' ), array( __CLASS__, 'render_quiz_questions' ), 'sntpt_quiz', 'normal', 'high' );
	}

	/* ---------------------------------------------------------------
	 * FORMATION
	 * ------------------------------------------------------------- */

	public static function render_formation_details( $post ) {
		wp_nonce_field( 'sntpt_save_formation', 'sntpt_formation_nonce' );

		$instructeur = get_post_meta( $post->ID, '_sntpt_instructeur', true );
		$niveau      = get_post_meta( $post->ID, '_sntpt_niveau', true );
		$duree       = get_post_meta( $post->ID, '_sntpt_duree_estimee', true );
		$objectifs   = get_post_meta( $post->ID, '_sntpt_objectifs', true );
		$prerequis   = get_post_meta( $post->ID, '_sntpt_prerequis', true );

		$instructeurs = get_users( array( 'role__in' => array( 'administrator', 'editor', 'author' ) ) );
		?>
		<p>
			<label for="sntpt_instructeur"><strong><?php esc_html_e( 'Formateur', 'sntpt-formation' ); ?></strong></label><br>
			<select name="sntpt_instructeur" id="sntpt_instructeur" style="width:100%;">
				<option value=""><?php esc_html_e( '— Choisir —', 'sntpt-formation' ); ?></option>
				<?php foreach ( $instructeurs as $user ) : ?>
					<option value="<?php echo esc_attr( $user->ID ); ?>" <?php selected( $instructeur, $user->ID ); ?>>
						<?php echo esc_html( $user->display_name ); ?>
					</option>
				<?php endforeach; ?>
			</select>
		</p>
		<p>
			<label for="sntpt_niveau"><strong><?php esc_html_e( 'Niveau', 'sntpt-formation' ); ?></strong></label><br>
			<select name="sntpt_niveau" id="sntpt_niveau" style="width:100%;">
				<?php
				$niveaux = array(
					'debutant'     => __( 'Débutant', 'sntpt-formation' ),
					'intermediaire' => __( 'Intermédiaire', 'sntpt-formation' ),
					'avance'       => __( 'Avancé', 'sntpt-formation' ),
				);
				foreach ( $niveaux as $val => $label ) {
					echo '<option value="' . esc_attr( $val ) . '" ' . selected( $niveau, $val, false ) . '>' . esc_html( $label ) . '</option>';
				}
				?>
			</select>
		</p>
		<p>
			<label for="sntpt_duree_estimee"><strong><?php esc_html_e( 'Durée estimée', 'sntpt-formation' ); ?></strong></label><br>
			<input type="text" id="sntpt_duree_estimee" name="sntpt_duree_estimee" value="<?php echo esc_attr( $duree ); ?>" placeholder="<?php esc_attr_e( 'ex : 3h30', 'sntpt-formation' ); ?>" style="width:100%;">
		</p>
		<p>
			<label for="sntpt_objectifs"><strong><?php esc_html_e( 'Objectifs pédagogiques', 'sntpt-formation' ); ?></strong></label><br>
			<textarea id="sntpt_objectifs" name="sntpt_objectifs" rows="4" style="width:100%;"><?php echo esc_textarea( $objectifs ); ?></textarea>
			<span class="description"><?php esc_html_e( 'Un objectif par ligne.', 'sntpt-formation' ); ?></span>
		</p>
		<p>
			<label for="sntpt_prerequis"><strong><?php esc_html_e( 'Prérequis', 'sntpt-formation' ); ?></strong></label><br>
			<textarea id="sntpt_prerequis" name="sntpt_prerequis" rows="3" style="width:100%;"><?php echo esc_textarea( $prerequis ); ?></textarea>
		</p>
		<?php
	}

	public static function render_formation_curriculum( $post ) {
		$lecons = get_posts(
			array(
				'post_type'      => 'sntpt_lecon',
				'posts_per_page' => -1,
				'post_status'    => 'any',
				'meta_query'     => array(
					'relation'         => 'AND',
					'formation_clause' => array(
						'key'     => '_sntpt_formation_id',
						'value'   => $post->ID,
						'compare' => '=',
						'type'    => 'NUMERIC',
					),
					'ordre_clause'     => array(
						'key'     => '_sntpt_ordre',
						'compare' => 'EXISTS',
						'type'    => 'NUMERIC',
					),
				),
				'orderby'        => array( 'ordre_clause' => 'ASC' ),
			)
		);

		if ( empty( $lecons ) ) {
			echo '<p>' . esc_html__( 'Aucune leçon n\'est encore rattachée à cette formation.', 'sntpt-formation' ) . '</p>';
		} else {
			echo '<table class="widefat"><thead><tr><th>' . esc_html__( 'Ordre', 'sntpt-formation' ) . '</th><th>' . esc_html__( 'Titre', 'sntpt-formation' ) . '</th><th>' . esc_html__( 'Type', 'sntpt-formation' ) . '</th><th></th></tr></thead><tbody>';
			foreach ( $lecons as $lecon ) {
				$type = get_post_meta( $lecon->ID, '_sntpt_type', true );
				$ordre = get_post_meta( $lecon->ID, '_sntpt_ordre', true );
				echo '<tr>';
				echo '<td>' . esc_html( $ordre ) . '</td>';
				echo '<td>' . esc_html( get_the_title( $lecon ) ) . '</td>';
				echo '<td>' . esc_html( $type ) . '</td>';
				echo '<td><a href="' . esc_url( get_edit_post_link( $lecon->ID ) ) . '">' . esc_html__( 'Modifier', 'sntpt-formation' ) . '</a></td>';
				echo '</tr>';
			}
			echo '</tbody></table>';
		}

		$add_url = admin_url( 'post-new.php?post_type=sntpt_lecon&formation_id=' . $post->ID );
		echo '<p><a href="' . esc_url( $add_url ) . '" class="button button-primary">' . esc_html__( '+ Ajouter une leçon', 'sntpt-formation' ) . '</a></p>';
	}

	public static function save_formation( $post_id ) {
		if ( ! isset( $_POST['sntpt_formation_nonce'] ) || ! wp_verify_nonce( sanitize_text_field( wp_unslash( $_POST['sntpt_formation_nonce'] ) ), 'sntpt_save_formation' ) ) {
			return;
		}
		if ( defined( 'DOING_AUTOSAVE' ) && DOING_AUTOSAVE ) {
			return;
		}
		if ( ! current_user_can( 'edit_post', $post_id ) ) {
			return;
		}

		if ( isset( $_POST['sntpt_instructeur'] ) ) {
			update_post_meta( $post_id, '_sntpt_instructeur', absint( $_POST['sntpt_instructeur'] ) );
		}
		if ( isset( $_POST['sntpt_niveau'] ) ) {
			update_post_meta( $post_id, '_sntpt_niveau', sanitize_key( $_POST['sntpt_niveau'] ) );
		}
		if ( isset( $_POST['sntpt_duree_estimee'] ) ) {
			update_post_meta( $post_id, '_sntpt_duree_estimee', sanitize_text_field( wp_unslash( $_POST['sntpt_duree_estimee'] ) ) );
		}
		if ( isset( $_POST['sntpt_objectifs'] ) ) {
			update_post_meta( $post_id, '_sntpt_objectifs', sanitize_textarea_field( wp_unslash( $_POST['sntpt_objectifs'] ) ) );
		}
		if ( isset( $_POST['sntpt_prerequis'] ) ) {
			update_post_meta( $post_id, '_sntpt_prerequis', sanitize_textarea_field( wp_unslash( $_POST['sntpt_prerequis'] ) ) );
		}
	}

	/* ---------------------------------------------------------------
	 * LEÇON
	 * ------------------------------------------------------------- */

	public static function render_lecon_details( $post ) {
		wp_nonce_field( 'sntpt_save_lecon', 'sntpt_lecon_nonce' );

		$formation_id = get_post_meta( $post->ID, '_sntpt_formation_id', true );
		if ( ! $formation_id && isset( $_GET['formation_id'] ) ) {
			$formation_id = absint( $_GET['formation_id'] );
		}
		$type      = get_post_meta( $post->ID, '_sntpt_type', true ) ?: 'video';
		$video_url = get_post_meta( $post->ID, '_sntpt_video_url', true );
		$ordre     = get_post_meta( $post->ID, '_sntpt_ordre', true ) ?: 1;
		$duree     = get_post_meta( $post->ID, '_sntpt_duree', true );
		$gratuit   = get_post_meta( $post->ID, '_sntpt_gratuit', true );

		$formations = get_posts( array( 'post_type' => 'sntpt_formation', 'posts_per_page' => -1, 'orderby' => 'title', 'order' => 'ASC' ) );
		?>
		<table class="form-table">
			<tr>
				<th><label for="sntpt_formation_id"><?php esc_html_e( 'Formation rattachée', 'sntpt-formation' ); ?></label></th>
				<td>
					<select name="sntpt_formation_id" id="sntpt_formation_id">
						<option value=""><?php esc_html_e( '— Choisir —', 'sntpt-formation' ); ?></option>
						<?php foreach ( $formations as $formation ) : ?>
							<option value="<?php echo esc_attr( $formation->ID ); ?>" <?php selected( $formation_id, $formation->ID ); ?>>
								<?php echo esc_html( get_the_title( $formation ) ); ?>
							</option>
						<?php endforeach; ?>
					</select>
				</td>
			</tr>
			<tr>
				<th><label for="sntpt_type"><?php esc_html_e( 'Type de leçon', 'sntpt-formation' ); ?></label></th>
				<td>
					<select name="sntpt_type" id="sntpt_type">
						<option value="video" <?php selected( $type, 'video' ); ?>><?php esc_html_e( 'Vidéo', 'sntpt-formation' ); ?></option>
						<option value="texte" <?php selected( $type, 'texte' ); ?>><?php esc_html_e( 'Texte', 'sntpt-formation' ); ?></option>
						<option value="quiz" <?php selected( $type, 'quiz' ); ?>><?php esc_html_e( 'Quiz', 'sntpt-formation' ); ?></option>
					</select>
				</td>
			</tr>
			<tr>
				<th><label for="sntpt_video_url"><?php esc_html_e( 'URL vidéo (YouTube, Vimeo, ou fichier .mp4)', 'sntpt-formation' ); ?></label></th>
				<td><input type="url" id="sntpt_video_url" name="sntpt_video_url" value="<?php echo esc_attr( $video_url ); ?>" class="regular-text"></td>
			</tr>
			<tr>
				<th><label for="sntpt_ordre"><?php esc_html_e( 'Ordre dans la formation', 'sntpt-formation' ); ?></label></th>
				<td><input type="number" min="1" id="sntpt_ordre" name="sntpt_ordre" value="<?php echo esc_attr( $ordre ); ?>"></td>
			</tr>
			<tr>
				<th><label for="sntpt_duree"><?php esc_html_e( 'Durée', 'sntpt-formation' ); ?></label></th>
				<td><input type="text" id="sntpt_duree" name="sntpt_duree" value="<?php echo esc_attr( $duree ); ?>" placeholder="<?php esc_attr_e( 'ex : 12 min', 'sntpt-formation' ); ?>"></td>
			</tr>
			<tr>
				<th><label for="sntpt_gratuit"><?php esc_html_e( 'Aperçu gratuit', 'sntpt-formation' ); ?></label></th>
				<td><label><input type="checkbox" id="sntpt_gratuit" name="sntpt_gratuit" value="1" <?php checked( $gratuit, '1' ); ?>> <?php esc_html_e( 'Accessible sans inscription (aperçu du cours)', 'sntpt-formation' ); ?></label></td>
			</tr>
		</table>
		<p class="description"><?php esc_html_e( 'Le contenu texte de la leçon se rédige dans l\'éditeur ci-dessus.', 'sntpt-formation' ); ?></p>
		<?php
	}

	public static function save_lecon( $post_id ) {
		if ( ! isset( $_POST['sntpt_lecon_nonce'] ) || ! wp_verify_nonce( sanitize_text_field( wp_unslash( $_POST['sntpt_lecon_nonce'] ) ), 'sntpt_save_lecon' ) ) {
			return;
		}
		if ( defined( 'DOING_AUTOSAVE' ) && DOING_AUTOSAVE ) {
			return;
		}
		if ( ! current_user_can( 'edit_post', $post_id ) ) {
			return;
		}

		if ( isset( $_POST['sntpt_formation_id'] ) ) {
			update_post_meta( $post_id, '_sntpt_formation_id', absint( $_POST['sntpt_formation_id'] ) );
		}
		if ( isset( $_POST['sntpt_type'] ) ) {
			update_post_meta( $post_id, '_sntpt_type', sanitize_key( $_POST['sntpt_type'] ) );
		}
		if ( isset( $_POST['sntpt_video_url'] ) ) {
			update_post_meta( $post_id, '_sntpt_video_url', esc_url_raw( wp_unslash( $_POST['sntpt_video_url'] ) ) );
		}
		if ( isset( $_POST['sntpt_ordre'] ) ) {
			update_post_meta( $post_id, '_sntpt_ordre', absint( $_POST['sntpt_ordre'] ) );
		}
		if ( isset( $_POST['sntpt_duree'] ) ) {
			update_post_meta( $post_id, '_sntpt_duree', sanitize_text_field( wp_unslash( $_POST['sntpt_duree'] ) ) );
		}
		update_post_meta( $post_id, '_sntpt_gratuit', isset( $_POST['sntpt_gratuit'] ) ? '1' : '' );
	}

	/* ---------------------------------------------------------------
	 * QUIZ
	 * ------------------------------------------------------------- */

	public static function render_quiz_lecon( $post ) {
		$lecon_id = get_post_meta( $post->ID, '_sntpt_lecon_id', true );
		$lecons   = get_posts(
			array(
				'post_type'      => 'sntpt_lecon',
				'posts_per_page' => -1,
				'meta_key'       => '_sntpt_type',
				'meta_value'     => 'quiz',
			)
		);
		?>
		<select name="sntpt_lecon_id" style="width:100%;">
			<option value=""><?php esc_html_e( '— Choisir —', 'sntpt-formation' ); ?></option>
			<?php foreach ( $lecons as $lecon ) : ?>
				<option value="<?php echo esc_attr( $lecon->ID ); ?>" <?php selected( $lecon_id, $lecon->ID ); ?>>
					<?php echo esc_html( get_the_title( $lecon ) ); ?>
				</option>
			<?php endforeach; ?>
		</select>
		<p class="description"><?php esc_html_e( 'Sélectionnez la leçon de type "Quiz" à laquelle ce questionnaire est rattaché.', 'sntpt-formation' ); ?></p>
		<?php
	}

	public static function render_quiz_questions( $post ) {
		wp_nonce_field( 'sntpt_save_quiz', 'sntpt_quiz_nonce' );
		$questions = get_post_meta( $post->ID, '_sntpt_questions', true );
		if ( ! is_array( $questions ) ) {
			$questions = array();
		}
		$questions_json = wp_json_encode( $questions );
		?>
		<div id="sntpt-quiz-builder" data-questions="<?php echo esc_attr( $questions_json ); ?>"></div>
		<textarea name="sntpt_questions_raw" id="sntpt_questions_raw" style="display:none;"></textarea>
		<p class="description"><?php esc_html_e( 'Ajoutez vos questions ci-dessus. Chaque question comporte 4 réponses possibles et une seule bonne réponse.', 'sntpt-formation' ); ?></p>
		<?php
	}

	public static function save_quiz( $post_id ) {
		if ( ! isset( $_POST['sntpt_quiz_nonce'] ) || ! wp_verify_nonce( sanitize_text_field( wp_unslash( $_POST['sntpt_quiz_nonce'] ) ), 'sntpt_save_quiz' ) ) {
			return;
		}
		if ( defined( 'DOING_AUTOSAVE' ) && DOING_AUTOSAVE ) {
			return;
		}
		if ( ! current_user_can( 'edit_post', $post_id ) ) {
			return;
		}

		if ( isset( $_POST['sntpt_lecon_id'] ) ) {
			update_post_meta( $post_id, '_sntpt_lecon_id', absint( $_POST['sntpt_lecon_id'] ) );
		}

		if ( isset( $_POST['sntpt_questions_raw'] ) ) {
			$raw = wp_unslash( $_POST['sntpt_questions_raw'] );
			$decoded = json_decode( $raw, true );
			$clean = array();
			if ( is_array( $decoded ) ) {
				foreach ( $decoded as $q ) {
					if ( empty( $q['question'] ) || empty( $q['options'] ) || ! is_array( $q['options'] ) ) {
						continue;
					}
					$options = array_map( 'sanitize_text_field', $q['options'] );
					$clean[] = array(
						'question' => sanitize_text_field( $q['question'] ),
						'options'  => array_values( $options ),
						'correct'  => isset( $q['correct'] ) ? absint( $q['correct'] ) : 0,
					);
				}
			}
			update_post_meta( $post_id, '_sntpt_questions', $clean );
		}
	}
}
