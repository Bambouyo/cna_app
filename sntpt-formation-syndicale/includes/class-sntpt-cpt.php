<?php
if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

/**
 * Déclare les types de contenus personnalisés (Formations, Leçons, Quiz)
 * et la taxonomie de catégories de formation.
 */
class SNTPT_CPT {

	public static function init() {
		add_action( 'init', array( __CLASS__, 'register_taxonomies' ) );
		add_action( 'init', array( __CLASS__, 'register_post_types' ) );
	}

	public static function register_post_types() {
		self::register_formation();
		self::register_lecon();
		self::register_quiz();
	}

	/**
	 * CPT Formation = un "cours" au sens Udemy.
	 */
	private static function register_formation() {
		$labels = array(
			'name'               => __( 'Formations', 'sntpt-formation' ),
			'singular_name'      => __( 'Formation', 'sntpt-formation' ),
			'add_new_item'       => __( 'Ajouter une formation', 'sntpt-formation' ),
			'edit_item'          => __( 'Modifier la formation', 'sntpt-formation' ),
			'new_item'           => __( 'Nouvelle formation', 'sntpt-formation' ),
			'view_item'          => __( 'Voir la formation', 'sntpt-formation' ),
			'search_items'       => __( 'Rechercher une formation', 'sntpt-formation' ),
			'not_found'          => __( 'Aucune formation trouvée', 'sntpt-formation' ),
			'menu_name'          => __( 'Formations SNTPT', 'sntpt-formation' ),
		);

		register_post_type(
			'sntpt_formation',
			array(
				'labels'       => $labels,
				'public'       => true,
				'show_in_menu' => true,
				'menu_icon'    => 'dashicons-welcome-learn-more',
				'supports'     => array( 'title', 'editor', 'thumbnail', 'excerpt' ),
				'has_archive'  => 'formations',
				'rewrite'      => array( 'slug' => 'formation' ),
				'show_in_rest' => true,
			)
		);
	}

	/**
	 * CPT Leçon = unité de contenu (vidéo, texte, quiz) rattachée à une formation.
	 */
	private static function register_lecon() {
		$labels = array(
			'name'          => __( 'Leçons', 'sntpt-formation' ),
			'singular_name' => __( 'Leçon', 'sntpt-formation' ),
			'add_new_item'  => __( 'Ajouter une leçon', 'sntpt-formation' ),
			'edit_item'     => __( 'Modifier la leçon', 'sntpt-formation' ),
			'menu_name'     => __( 'Leçons', 'sntpt-formation' ),
		);

		register_post_type(
			'sntpt_lecon',
			array(
				'labels'       => $labels,
				'public'       => true,
				'show_in_menu' => 'edit.php?post_type=sntpt_formation',
				'supports'     => array( 'title', 'editor' ),
				'has_archive'  => false,
				'rewrite'      => array( 'slug' => 'lecon' ),
				'show_in_rest' => true,
			)
		);
	}

	/**
	 * CPT Quiz = questionnaire d'évaluation rattaché à une leçon.
	 */
	private static function register_quiz() {
		$labels = array(
			'name'          => __( 'Quiz', 'sntpt-formation' ),
			'singular_name' => __( 'Quiz', 'sntpt-formation' ),
			'add_new_item'  => __( 'Ajouter un quiz', 'sntpt-formation' ),
			'edit_item'     => __( 'Modifier le quiz', 'sntpt-formation' ),
			'menu_name'     => __( 'Quiz', 'sntpt-formation' ),
		);

		register_post_type(
			'sntpt_quiz',
			array(
				'labels'       => $labels,
				'public'       => false,
				'show_ui'      => true,
				'show_in_menu' => 'edit.php?post_type=sntpt_formation',
				'supports'     => array( 'title' ),
				'show_in_rest' => false,
			)
		);
	}

	/**
	 * Taxonomie hiérarchique de catégories de formation (ex: Droit du travail,
	 * Santé & Sécurité, Négociation collective...).
	 */
	public static function register_taxonomies() {
		$labels = array(
			'name'          => __( 'Catégories de formation', 'sntpt-formation' ),
			'singular_name' => __( 'Catégorie de formation', 'sntpt-formation' ),
			'search_items'  => __( 'Rechercher une catégorie', 'sntpt-formation' ),
			'all_items'     => __( 'Toutes les catégories', 'sntpt-formation' ),
			'edit_item'     => __( 'Modifier la catégorie', 'sntpt-formation' ),
			'add_new_item'  => __( 'Ajouter une catégorie', 'sntpt-formation' ),
			'menu_name'     => __( 'Catégories', 'sntpt-formation' ),
		);

		register_taxonomy(
			'sntpt_categorie',
			array( 'sntpt_formation' ),
			array(
				'labels'            => $labels,
				'hierarchical'      => true,
				'show_ui'           => true,
				'show_admin_column' => true,
				'show_in_rest'      => true,
				'rewrite'           => array( 'slug' => 'categorie-formation' ),
			)
		);
	}
}
