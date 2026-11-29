(define (domain blocksworld-c2)
  (:requirements :strips :typing :negative-preconditions)
  (:types crane block table - object)
  (:predicates
    (clear ?x - object)
    (flagged ?x - object)
    (handempty ?x - object)
    (heavy ?x - object)
    (heavy-capable ?x - object)
    (marked ?x - object)
    (on ?x1 - object ?x2 - object)
    (ontable ?x1 - object ?x2 - object)
    (sealed ?x1 - object)
    (table-full ?x1 - object)
    (holding ?c - object ?b - object)
  )

  (:action pickup-table-light
    :parameters (?c - object ?b - object ?t - object)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (heavy ?b)) (not (flagged ?t)))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (ontable ?b ?t)) (not (clear ?b)) (not (table-full ?t)))
  )

  (:action pickup-table-heavy
    :parameters (?c - object ?b - object ?t - object)
    :precondition (and (handempty ?c) (heavy-capable ?c) (clear ?b) (ontable ?b ?t) (heavy ?b) (not (flagged ?t)))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (ontable ?b ?t)) (not (clear ?b)) (not (table-full ?t)))
  )

  (:action unstack-light
    :parameters (?c - object ?b1 - object ?b2 - object)
    :precondition (and (handempty ?c) (clear ?b1) (on ?b1 ?b2) (not (heavy ?b1)))
    :effect (and (not (handempty ?c)) (holding ?c ?b1) (not (on ?b1 ?b2)) (not (clear ?b1)) (clear ?b2))
  )

  (:action unstack-heavy
    :parameters (?c - object ?b1 - object ?b2 - object)
    :precondition (and (handempty ?c) (heavy-capable ?c) (clear ?b1) (on ?b1 ?b2) (heavy ?b1))
    :effect (and (not (handempty ?c)) (holding ?c ?b1) (not (on ?b1 ?b2)) (not (clear ?b1)) (clear ?b2))
  )

  (:action putdown-table
    :parameters (?c - object ?b - object ?t - object)
    :precondition (and (holding ?c ?b) (not (table-full ?t)) (not (flagged ?t)))
    :effect (and (handempty ?c) (not (holding ?c ?b)) (ontable ?b ?t) (clear ?b))
  )

  (:action stack
    :parameters (?c - object ?b1 - object ?b2 - object)
    :precondition (and (holding ?c ?b1) (clear ?b2) (not (marked ?b2)) (not (sealed ?b1)))
    :effect (and (handempty ?c) (not (holding ?c ?b1)) (on ?b1 ?b2) (clear ?b1) (not (clear ?b2)))
  )
)
