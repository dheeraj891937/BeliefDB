(define (domain crane-blocks-c1)
  (:requirements :strips :typing :negative-preconditions)
  (:types block table crane - object)
  (:predicates
    (clear ?x - object)
    (flagged ?x - object)
    (handempty ?x - object)
    (heavy ?x - object)
    (heavy-capable ?x - object)
    (marked ?x - object)
    (on ?x1 - object ?x2 - object)
    (ontable ?x1 - object ?x2 - object)
    (sealed ?x - object)
    (table-full ?x - object)
    (holding ?c - crane ?b - block)
  )

  (:action pickup-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (flagged ?t)) (not (heavy ?b)) (not (marked ?b)))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (ontable ?b ?t)) (not (table-full ?t)) (not (clear ?b)))
  )

  (:action pickup-heavy-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (flagged ?t)) (heavy ?b) (heavy-capable ?c) (not (marked ?b)))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (ontable ?b ?t)) (not (table-full ?t)) (not (clear ?b)))
  )

  (:action putdown-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (flagged ?t)) (not (table-full ?t)))
    :effect (and (handempty ?c) (not (holding ?c ?b)) (ontable ?b ?t) (clear ?b) (table-full ?t))
  )

  (:action unstack-block
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (handempty ?c) (clear ?b1) (on ?b1 ?b2) (not (heavy ?b1)) (not (marked ?b1)))
    :effect (and (not (handempty ?c)) (holding ?c ?b1) (not (on ?b1 ?b2)) (clear ?b2) (not (clear ?b1)))
  )

  (:action unstack-heavy-block
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (handempty ?c) (clear ?b1) (on ?b1 ?b2) (heavy ?b1) (heavy-capable ?c) (not (marked ?b1)))
    :effect (and (not (handempty ?c)) (holding ?c ?b1) (not (on ?b1 ?b2)) (clear ?b2) (not (clear ?b1)))
  )

  (:action stack-block
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (holding ?c ?b1) (clear ?b2) (not (marked ?b2)) (not (sealed ?b1)))
    :effect (and (handempty ?c) (not (holding ?c ?b1)) (not (clear ?b2)) (on ?b1 ?b2) (clear ?b1))
  )
)
